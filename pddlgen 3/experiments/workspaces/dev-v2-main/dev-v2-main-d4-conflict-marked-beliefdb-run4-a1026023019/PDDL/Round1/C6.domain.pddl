(define (domain blocksworld-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - table)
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

  (:action pick-up-from-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (flagged ?t)) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-from-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (clear ?b) (ontable ?b ?t))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (sealed ?b1)) (not (marked ?b2)))
    :effect (and (not (holding ?c ?b1)) (handempty ?c) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2))
  )

  (:action unstack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (on ?b1 ?b2) (clear ?b1) (handempty ?c) (not (heavy ?b1)) (not (marked ?b1)))
    :effect (and (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2) (not (handempty ?c)) (holding ?c ?b1))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (on ?b1 ?b2) (clear ?b1) (handempty ?c) (heavy ?b1) (heavy-capable ?c) (not (marked ?b1)))
    :effect (and (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2) (not (handempty ?c)) (holding ?c ?b1))
  )
)
