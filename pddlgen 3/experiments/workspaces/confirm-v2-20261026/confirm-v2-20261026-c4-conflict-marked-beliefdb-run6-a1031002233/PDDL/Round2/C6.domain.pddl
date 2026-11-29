(define (domain blocksworld-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?x - block)
    (on ?x - block ?y - block)
    (ontable ?x - block ?t - table)
    (sealed ?x - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (ontable ?b ?t) (clear ?b) (handempty ?c) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (ontable ?b ?t) (clear ?b) (handempty ?c) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (sealed ?b1)) (not (marked ?b2)))
    :effect (and (not (holding ?c ?b1)) (handempty ?c) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (on ?b1 ?b2) (clear ?b1) (handempty ?c) (not (marked ?b1)) (not (sealed ?b1)) (not (heavy ?b1)))
    :effect (and (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2) (not (handempty ?c)) (holding ?c ?b1))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (on ?b1 ?b2) (clear ?b1) (handempty ?c) (not (marked ?b1)) (not (sealed ?b1)) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2) (not (handempty ?c)) (holding ?c ?b1))
  )
)
