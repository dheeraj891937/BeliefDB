(define (domain crane-block-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?x - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t))
                       (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b))
                 (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pick-up-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t))
                       (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b))
                 (not (table-full ?t)) (holding ?c ?b))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (holding ?c ?b)))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (not (on ?b1 ?b2)) (not (clear ?b1))
                 (clear ?b2) (holding ?c ?b1))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (on ?b1 ?b2)) (not (clear ?b1))
                 (clear ?b2) (holding ?c ?b1))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (sealed ?b1)) (not (marked ?b2)))
    :effect (and (handempty ?c) (on ?b1 ?b2) (clear ?b1) (not (clear ?b2))
                 (not (holding ?c ?b1)))
  )
)
