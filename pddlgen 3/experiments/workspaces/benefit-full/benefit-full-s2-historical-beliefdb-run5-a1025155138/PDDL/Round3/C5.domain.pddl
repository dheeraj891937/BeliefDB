(define (domain crane-blocksworld-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 ?x2 - object)
    (ontable ?x1 ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (ontable ?b ?t) (table-full ?t))
  )

  (:action stack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (heavy ?b1)) (not (sealed ?b1)) (not (marked ?b2)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2))
  )

  (:action stack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (heavy ?b1) (heavy ?b2) (not (sealed ?b1)) (not (marked ?b2)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2))
  )
)
