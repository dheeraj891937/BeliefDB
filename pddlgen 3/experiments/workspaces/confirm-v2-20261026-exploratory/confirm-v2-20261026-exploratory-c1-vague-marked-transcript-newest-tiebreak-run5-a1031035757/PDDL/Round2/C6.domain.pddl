(define (domain blocksworld-crane-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x1 - object)
    (flagged ?x1 - table)
    (handempty ?x1 - crane)
    (heavy ?x1 - block)
    (heavy-capable ?x1 - crane)
    (marked ?x1 - block)
    (on ?x1 - block ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x1 - block)
    (table-full ?x1 - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action put-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b))
  )

  (:action unstack-marked-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (marked ?b1) (not (heavy ?b1)) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2))
  )

  (:action unstack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)) (not (marked ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (sealed ?b1)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (on ?b1 ?b2) (clear ?b1) (not (clear ?b2)))
  )
)
